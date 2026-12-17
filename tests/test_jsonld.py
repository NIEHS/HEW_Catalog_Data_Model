import unittest

from rdflib import RDF, URIRef

from hew_model.jsonld import jsonld_graph, round_trip_jsonld, to_jsonld


class TestJsonLdRoundTrip(unittest.TestCase):
    def test_literature_resource_round_trip_preserves_graph(self):
        instance = {
            "id": "HEWRES:laserai_3541",
            "title": "Assessment of biometeorological conditions",
            "resource_type": "literature",
            "doi": "10.1007/s00484-024-02666-w",
            "pmid": "38639787",
            "annotations": [
                {
                    "id": "HEWANN:laserai_3541",
                    "subject": "HEWRES:laserai_3541",
                    "coding_scheme": "LaserAI Export",
                    "coding_method": "laser_ai_generated",
                    "reference_type": "research_article",
                    "information_source": "complete_resource",
                    "exposure_annotations": [
                        {"coded_concept": "Temperature"},
                        {"coded_concept": "Extreme Heat/Heat"},
                    ],
                }
            ],
        }

        instance["authors"] = [
            {"id": "PERSON:example_pi", "agent_type": "Person", "name": "Carberry, Josiah"}
        ]

        document = to_jsonld(instance)
        graph = jsonld_graph(document)

        self.assertIn("@context", document)
        self.assertEqual(document["authors"][0]["@type"], "Person")
        self.assertEqual(document["annotations"][0]["@type"], "HEWSystematicReviewAnnotation")
        self.assertIn(
            URIRef("https://w3id.org/hew/resource/laserai_3541"),
            set(graph.subjects()),
        )
        self.assertTrue(round_trip_jsonld(document))

    def test_agent_role_rdf_does_not_assert_activity_participation(self):
        instance = {
            "id": "HEWPROJECT:example",
            "title": "Example project",
            "agent_associations": [{
                "id": "HEWASSOC:resource-curator",
                "agent": "PERSON:example_curator",
                "associated_with": "HEWRES:catalog",
                "role": "curator",
            }],
        }
        document = to_jsonld(instance, class_name="Project")
        graph = jsonld_graph(document)
        hew = "https://w3id.org/hew/"
        association = next(graph.objects(
            URIRef("https://w3id.org/hew/project/example"),
            URIRef(hew + "agent_associations"),
        ))
        self.assertIn((association, RDF.type, URIRef(hew + "AgentAssociation")), graph)
        self.assertNotIn(
            (association, RDF.type, URIRef("http://www.w3.org/ns/prov#Association")), graph
        )
        self.assertFalse(list(graph.triples(
            (None, URIRef("http://www.w3.org/ns/prov#qualifiedAssociation"), None)
        )))
        self.assertTrue(round_trip_jsonld(document))

    def test_geospatial_nested_objects_receive_types(self):
        instance = {
            "id": "HEWRES:heat-grid",
            "title": "Example heat grid",
            "resource_type": "geospatial_dataset",
            "spatial_extent": {
                "geometry": {
                    "geometry_type": "polygon",
                    "wkt": "POLYGON((-1 0, 1 0, 1 1, -1 1, -1 0))",
                },
                "named_locations": [
                    {"location_id": "geonames:6252001", "name": "United States"}
                ],
            },
            "environmental_variables": [
                {
                    "id": "HEWVAR:tmax",
                    "name": "tmax",
                    "spatial_support": {"support_type": "raster_grid_cell"},
                    "temporal_support": {"temporal_alignment": "end"},
                }
            ],
        }

        document = to_jsonld(instance, class_name="DatasetResource")

        self.assertEqual(document["@type"], "DatasetResource")
        self.assertEqual(document["spatial_extent"]["@type"], "SpatialExtent")
        self.assertEqual(
            document["spatial_extent"]["geometry"]["@type"], "Geometry"
        )
        self.assertEqual(
            document["environmental_variables"][0]["@type"], "EnvironmentalVariable"
        )
        self.assertTrue(round_trip_jsonld(document))


    def test_survey_instrument_nested_objects_receive_types(self):
        instance = {
            "id": "HEWRES:heat-health-survey",
            "title": "Heat and health symptoms survey",
            "resource_type": "survey_instrument",
            "geographic_locations": ["united_states"],
            "geographic_features": ["urban"],
            "exposure_agents": ["physical_or_violence_agent"],
            "health_impacts": ["respiratory"],
            "survey_constructs": [
                {
                    "id": "HEWCONSTRUCT:asthma",
                    "name": "Asthma",
                    "concept_mappings": ["HEWM:0000069"],
                }
            ],
            "survey_questions": [
                {
                    "id": "HEWQUESTION:heat-symptoms-01",
                    "position": 1,
                    "text": "Did you experience heat-related symptoms?",
                    "response_options": [{"code": "1", "label": "Yes"}],
                    "response_variables": ["HEWVAR:heat-symptom"],
                }
            ],
        }

        document = to_jsonld(instance, class_name="SurveyInstrument")
        graph = jsonld_graph(document)

        question = document["survey_questions"][0]
        self.assertEqual(question["@type"], "SurveyQuestion")
        self.assertEqual(question["response_options"][0]["@type"], "ResponseOption")
        self.assertIn(
            URIRef("https://w3id.org/hew/question/heat-symptoms-01"),
            set(graph.subjects()),
        )
        self.assertIn("ECTO", document["@context"])
        self.assertIn("MONDO", document["@context"])
        self.assertIn("HEWM", document["@context"])
        self.assertEqual(
            document["survey_constructs"][0]["concept_mappings"],
            ["HEWM:0000069"],
        )
        self.assertIn(
            URIRef("https://w3id.org/hew/measures/term/0000069"),
            set(graph.objects()),
        )
        self.assertTrue(round_trip_jsonld(document))


if __name__ == "__main__":
    unittest.main()
