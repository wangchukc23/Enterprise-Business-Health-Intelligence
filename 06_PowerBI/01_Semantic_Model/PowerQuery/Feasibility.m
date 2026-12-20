let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_feasibility.csv"), [Delimiter=",", Columns=30, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Question", type text}, {"Source", type text}, {"Grain", type text}, {"Rows", Int64.Type}, {"Distinct_Keys", Int64.Type}, {"Null_Keys", Int64.Type}, {"Duplicate_Keys", Int64.Type}, {"Fields", type text}, {"Missing", type text}, {"Storage_Types", type text}, {"Temporal_Field", type text}, {"First_Date", type date}, {"Last_Date", type date}, {"Invalid_Or_Missing_Date", Int64.Type}, {"Monthly_Counts", type text}, {"Candidate_Features", type text}, {"Complete_Feature_Rows", Int64.Type}, {"Excluded_Outcome_Fields", type text}, {"Target_Kind", type text}, {"Target_Eligible_Rows", Int64.Type}, {"Missing_Completion", Int64.Type}, {"Invalid_Target", Int64.Type}, {"Target_Class_Counts", type text}, {"Duration_Summary", type text}, {"Target_Months", type text}, {"Candidate_Split", type text}, {"Restriction", type text}, {"Feature_AsOf_Verified", type logical}, {"Model_Training_Authorized", type logical}}, "en-US")
in
    Typed
